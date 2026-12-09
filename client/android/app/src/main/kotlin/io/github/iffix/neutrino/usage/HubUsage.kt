package io.github.iffix.neutrino.usage

import kotlinx.serialization.Serializable

/**
 * The bytes carried through one hub on one day, both directions together: the state document's `usage_today`.
 *
 * @property day The local day counted, `YYYY-MM-DD`.
 * @property features The bytes by the feature that opened each stream: `apps`, `desktops`, `files`, `ai`,
 *   `terminals`, `panel`.
 * @property apps The bytes of each app opened through the hub, the largest first.
 * @property paths The bytes by the path the channel was on.
 */
@Serializable
data class HubUsage(
    val day: String = "",
    val features: Map<String, Long> = emptyMap(),
    val apps: List<HubAppUsage> = emptyList(),
    val paths: Map<String, Long> = emptyMap(),
) {
    /**
     * Count more bytes.
     *
     * @param feature The feature that opened the stream.
     * @param path The path the channel was on, empty when not known.
     * @param bytes The bytes, both directions together.
     * @param app The app's title and its machine's name for an app's stream, null for any other.
     * @return The usage with them counted.
     */
    fun plus(feature: String, path: String, bytes: Long, app: Pair<String, String>?): HubUsage {
        val counted = copy(features = features + (feature to (features[feature] ?: 0) + bytes))
        val withPath = if (path.isEmpty()) {
            counted
        } else {
            counted.copy(
                paths =
                    paths + (path to (paths[path] ?: 0) + bytes),
            )
        }
        if (app == null) return withPath
        val (name, machine) = app
        val found = apps.any { it.name == name && it.machine == machine }
        val next = if (found) {
            apps.map { if (it.name == name && it.machine == machine) it.copy(bytes = it.bytes + bytes) else it }
        } else {
            apps + HubAppUsage(name, machine, bytes)
        }
        return withPath.copy(apps = next.sortedByDescending { it.bytes })
    }
}
