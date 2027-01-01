package io.github.iffix.neutrino.update

import com.sun.net.httpserver.HttpServer
import io.github.iffix.neutrino.channel.ChannelResult
import java.io.File
import java.net.InetSocketAddress
import java.security.MessageDigest
import java.util.Collections
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class HttpUpdateFetcherTest {
    @get:Rule
    val folder = TemporaryFolder()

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
    fun aDownloadTellsItsSiteAndItsBytes() = runBlocking {
        val body = """{"tag": "v0.7.9", "version": "0.7.9"}""".toByteArray()
        val digest = MessageDigest.getInstance("SHA-256").digest(body).joinToString("") { "%02x".format(it) }
        val target = File(folder.root, "app.apk")
        val progress = FileProgress()

        val result = HttpUpdateFetcher(this)
            .download(listOf("http://127.0.0.1:${server.address.port}/app.apk"), target, digest, progress)

        assertTrue(result is ChannelResult.Ok)
        assertEquals("127.0.0.1", progress.site)
        assertEquals(body.size.toLong(), progress.receivedBytes)
        assertEquals(body.size.toLong(), progress.totalBytes)
    }

    @Test
    fun theUpdateCheckSendsTheFixedUserAgentAlone() = runBlocking {
        val url = "http://127.0.0.1:${server.address.port}/latest.json"

        val result = HttpUpdateFetcher(this).document(listOf(url)) { true }

        assertTrue(result is ChannelResult.Ok)
        assertEquals(listOf<String?>("neutrino-client"), agents.toList())
    }
}
