package io.github.iffix.neutrino.path_test

import io.github.iffix.neutrino.channel.ChannelCandidate
import io.github.iffix.neutrino.channel.ChannelResult
import kotlinx.coroutines.flow.Flow
import kotlinx.serialization.json.JsonObject

/** What the performance test asks of the transport, which runs one path's steps and measures every figure. */
interface PathTestProbe {
    /** Each running path test's steps, as the transport moves through them. */
    val steps: Flow<PathTestStep>

    /**
     * Run one path's steps.
     *
     * @param bindingId The hub.
     * @param candidates The path's candidate addresses.
     * @param hello The probe's `hello`, `is_probe` in it; null for a reach-only test, which closes at the handshake.
     * @param downBytes The most the download carries.
     * @param upBytes The most the upload carries.
     * @param isLive Whether the path is the live session's, the test of a hub of protocol 4.
     * @return The path's figures, `test.paths[]`'s fields but `path`, with `code` and `params` for a path
     *   the transport could not finish; a refusal when the transport did not run it.
     */
    suspend fun test(
        bindingId: String,
        candidates: List<ChannelCandidate>,
        hello: JsonObject?,
        downBytes: Long,
        upBytes: Long,
        isLive: Boolean,
    ): ChannelResult<JsonObject>
}
