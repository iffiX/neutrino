package io.github.iffix.neutrino.usage

import io.github.iffix.neutrino.CLIENT_USAGE_PUBLISH_MILLIS
import java.time.ZoneOffset
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.advanceTimeBy
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

@OptIn(ExperimentalCoroutinesApi::class)
class HubUsageMeterTest {
    @get:Rule
    val folder = TemporaryFolder()

    private var now = 1_765_200_000_000L

    private fun TestScope.meter(): HubUsageMeter =
        HubUsageMeter(folder.root.resolve("usage.json"), backgroundScope, { now }, { ZoneOffset.UTC })

    @Test
    fun bytesAreCountedByFeatureByAppAndByPath() = runTest {
        val meter = meter()
        meter.start()
        meter.count("b1", "apps", "lan", 100, 900, "Gitea" to "nas")
        meter.count("b1", "apps", "lan", 50, 0, "Jellyfin" to "nas")
        meter.count("b1", "files", "direct", 10, 20)
        meter.count("b1", "terminals", "lan", 0, 0)
        advanceTimeBy(CLIENT_USAGE_PUBLISH_MILLIS + 1)
        val today = meter.lines.value.getValue("b1").today
        assertEquals("2025-12-08", today.day)
        assertEquals(mapOf("apps" to 1050L, "files" to 30L), today.features)
        assertEquals(listOf(HubAppUsage("Gitea", "nas", 1000), HubAppUsage("Jellyfin", "nas", 50)), today.apps)
        assertEquals(mapOf("lan" to 1050L, "direct" to 30L), today.paths)
    }

    @Test
    fun theCountsAreKeptAndStartAgainAtMidnight() = runTest {
        val first = meter()
        first.count("b1", "ai", "lan", 5, 5)
        first.write()
        val second = meter()
        second.start()
        advanceTimeBy(CLIENT_USAGE_PUBLISH_MILLIS + 1)
        assertEquals(mapOf("ai" to 10L), second.lines.value.getValue("b1").today.features)
        now += 86_400_000
        second.count("b2", "ai", "lan", 1, 0)
        advanceTimeBy(CLIENT_USAGE_PUBLISH_MILLIS + 1)
        assertEquals(emptyMap<String, Long>(), second.lines.value.getValue("b1").today.features)
        assertEquals("2025-12-09", second.lines.value.getValue("b1").today.day)
    }

    @Test
    fun aSessionsBytesStartAgainAtEachWelcomeAndALeaveTakesTheCounts() = runTest {
        val meter = meter()
        meter.start()
        meter.session("b1", 300, 4000)
        advanceTimeBy(CLIENT_USAGE_PUBLISH_MILLIS + 1)
        assertEquals(300L, meter.lines.value.getValue("b1").sessionUpBytes)
        meter.startSession("b1")
        advanceTimeBy(CLIENT_USAGE_PUBLISH_MILLIS + 1)
        assertEquals(0L, meter.lines.value.getValue("b1").sessionDownBytes)
        meter.count("b1", "panel", "lan", 1, 1)
        meter.forget("b1")
        assertNull(meter.lines.value["b1"])
        assertNull(meter().lines.value["b1"])
    }
}
