package io.github.iffix.neutrino.overlay

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.encodeToJsonElement
import org.junit.Assert.assertEquals
import org.junit.Test

class OverlayEngineMessageTest {
    private val json = Json {
        ignoreUnknownKeys = true
        encodeDefaults = false
    }

    @Test
    fun aStartNamesItsFieldsAsTheEnginesRead() {
        val start = OverlayEngineMessage(
            kind = OverlayEngineMessage.KIND_START,
            overlay = JsonPrimitive("o"),
            hostname = "phone",
            version = "0.7.5",
            sdkInt = 35,
            hostDns = listOf("10.0.2.3"),
        )
        val keys = (json.encodeToJsonElement(start) as JsonObject).keys
        assertEquals(setOf("kind", "overlay", "hostname", "version", "sdk_int", "host_dns"), keys)
    }

    @Test
    fun aRenewIsItsKindAlone() {
        val renew = OverlayEngineMessage(kind = OverlayEngineMessage.KIND_RENEW)
        assertEquals("""{"kind":"renew"}""", json.encodeToString(renew))
    }

    @Test
    fun aTunRequestReadsEveryField() {
        val line = """{"kind":"tun_request","addresses":["100.64.0.7/32"],"routes":["100.64.0.0/10"],""" +
            """"dns_servers":["100.100.100.100"],"search_domains":["tail1234.ts.net"],"mtu":1280,"later":1}"""
        val request = json.decodeFromString<OverlayEngineMessage>(line)
        assertEquals(listOf("100.64.0.7/32"), request.addresses)
        assertEquals(listOf("100.100.100.100"), request.dnsServers)
        assertEquals(listOf("tail1234.ts.net"), request.searchDomains)
        assertEquals(1280, request.mtu)
    }

    @Test
    fun aTunAnswerSaysWhetherTheAppBuiltIt() {
        val built = OverlayEngineMessage(kind = OverlayEngineMessage.KIND_TUN, isOk = true)
        assertEquals("""{"kind":"tun","is_ok":true}""", json.encodeToString(built))
        assertEquals("""{"kind":"tun"}""", json.encodeToString(built.copy(isOk = false)))
    }
}
