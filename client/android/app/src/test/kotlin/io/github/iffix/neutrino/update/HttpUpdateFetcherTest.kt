package io.github.iffix.neutrino.update

import com.sun.net.httpserver.HttpServer
import io.github.iffix.neutrino.channel.ChannelResult
import java.net.InetSocketAddress
import java.util.Collections
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

class HttpUpdateFetcherTest {
    private val agents: MutableList<String?> = Collections.synchronizedList(mutableListOf())
    private lateinit var server: HttpServer

    @Before
    fun start() {
        server = HttpServer.create(InetSocketAddress("127.0.0.1", 0), 0)
        server.createContext("/") { exchange ->
            agents += exchange.requestHeaders.getFirst("User-Agent")
            val body = """{"tag": "v0.7.9", "version": "0.7.9"}""".toByteArray()
            exchange.sendResponseHeaders(200, body.size.toLong())
            exchange.responseBody.use { it.write(body) }
        }
        server.start()
    }

    @After
    fun stop() {
        server.stop(0)
    }

    @Test
    fun theUpdateCheckSendsTheFixedUserAgentAlone() = runBlocking {
        val url = "http://127.0.0.1:${server.address.port}/latest.json"

        val result = HttpUpdateFetcher(this).document(listOf(url)) { true }

        assertTrue(result is ChannelResult.Ok)
        assertEquals(listOf<String?>("neutrino-client"), agents.toList())
    }
}
