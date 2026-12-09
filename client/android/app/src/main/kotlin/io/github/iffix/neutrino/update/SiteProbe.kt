package io.github.iffix.neutrino.update

/**
 * What one probe of a release site measured.
 *
 * @property url The address probed.
 * @property speed The bytes a second from the first byte to the last, null when the site did not answer in time.
 * @property latencyMs The time from the request to the first byte, null when the site did not answer in time.
 */
data class SiteProbe(val url: String, val speed: Double?, val latencyMs: Double?)
