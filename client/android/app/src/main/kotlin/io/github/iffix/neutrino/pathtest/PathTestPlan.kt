package io.github.iffix.neutrino.pathtest

import io.github.iffix.neutrino.channel.ChannelCandidate
import io.github.iffix.neutrino.channel.HubPath
import kotlinx.serialization.json.JsonObject

/**
 * What one hub's test runs, as its session knows it at the press.
 *
 * @property paths The paths to test, in rank order, as the last round left them: a path whose virtual network is
 *   not on carries `overlay_off` and is not dialled.
 * @property candidates Each path's candidate addresses, by its word.
 * @property hello The probe's `hello`; null for a hub out of reach, whose test is reach-only.
 * @property isLive Whether the hub speaks protocol 4, so the live path alone is tested on the live session.
 */
data class PathTestPlan(
    val paths: List<HubPath>,
    val candidates: Map<String, List<ChannelCandidate>>,
    val hello: JsonObject?,
    val isLive: Boolean,
)
