package io.github.iffix.neutrino.path_test

import io.github.iffix.neutrino.PATH_TEST_COMMAND_TIMEOUT_S
import io.github.iffix.neutrino.channel.ChannelCandidate
import io.github.iffix.neutrino.channel.ChannelResult
import io.github.iffix.neutrino.transport.ClientTransport
import kotlinx.coroutines.flow.Flow
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put

/**
 * The transport's `path_test`, which runs one path's steps and measures every figure itself.
 *
 * @param transport The transport's local channel.
 */
class TransportPathTestProbe(private val transport: ClientTransport) : PathTestProbe {
    override val steps: Flow<PathTestStep>
        get() = transport.testSteps

    override suspend fun test(
        bindingId: String,
        candidates: List<ChannelCandidate>,
        hello: JsonObject?,
        downBytes: Long,
        upBytes: Long,
        isLive: Boolean,
    ): ChannelResult<JsonObject> {
        val fields = buildJsonObject {
            put("binding", bindingId)
            put(
                "candidates",
                JsonArray(
                    candidates.map {
                        buildJsonObject {
                            put("address", it.address)
                            put("path", it.path)
                        }
                    },
                ),
            )
            if (hello != null) put("hello", hello)
            put("down_bytes", downBytes)
            put("up_bytes", upBytes)
            if (isLive) put("is_live", true)
        }
        return transport.command("path_test", fields, PATH_TEST_COMMAND_TIMEOUT_S * 1000)
    }
}
