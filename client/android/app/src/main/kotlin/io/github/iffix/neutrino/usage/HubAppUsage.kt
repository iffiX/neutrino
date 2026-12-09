package io.github.iffix.neutrino.usage

import kotlinx.serialization.Serializable

/**
 * One app's bytes through a hub today.
 *
 * @property name The app's title.
 * @property machine Its machine's name.
 * @property bytes The bytes, both directions together.
 */
@Serializable
data class HubAppUsage(val name: String, val machine: String, val bytes: Long)
