package io.github.iffix.neutrino.screen

import io.github.iffix.neutrino.channel.HubPath
import io.github.iffix.neutrino.design.DotTone
import io.github.iffix.neutrino.words.WordCatalog
import java.time.ZoneOffset
import org.junit.Assert.assertEquals
import org.junit.Test

class DetailsTextTest {
    private val words = WordCatalog(
        mapOf(
            "ui.time.h_min" to "{h} h {min} min",
            "ui.time.min_s" to "{min} min {s} s",
            "ui.time.min" to "{min} min",
            "ui.time.s" to "{s} s",
            "ui.time.just_now" to "just now",
            "ui.time.minutes_ago" to "{n} min ago",
            "ui.time.hours_ago" to "{n} h ago",
            "ui.time.days_ago" to "{n} d ago",
            "ui.through.direct" to "Direct",
            "ui.through.netbird" to "NetBird",
            "ui.through.sakurafrp" to "SakuraFrp",
            "ui.link.p2p" to "peer to peer",
            "ui.ip.6" to "IPv6",
        ),
    )

    @Test
    fun aNumberHasOneDecimalUnderTenAndNoneFromTen() {
        assertEquals("—", detailsNumber(null))
        assertEquals("0", detailsNumber(0.0))
        assertEquals("3.4", detailsNumber(3.42))
        assertEquals("3", detailsNumber(3.04))
        assertEquals("12", detailsNumber(12.4))
        assertEquals("—", detailsUnit(null, "ms"))
        assertEquals("8.5 ms", detailsUnit(8.5, "ms"))
    }

    @Test
    fun aRoundTripPastTheTimeoutReadsAsBeyondIt() {
        assertEquals("> 3000", detailsRtt(null, 3000))
        assertEquals("> 3000 ms", detailsRttUnit(null, 3000))
        assertEquals("41", detailsRtt(41.2, 3000))
    }

    @Test
    fun bytesAreInDecimalUnits() {
        assertEquals("0" to "B", detailsByteParts(0))
        assertEquals("999" to "B", detailsByteParts(999))
        assertEquals("1.5" to "KB", detailsByteParts(1500))
        assertEquals("12" to "MB", detailsByteParts(12_300_000))
        assertEquals("2.1 GB", detailsBytes(2_100_000_000))
    }

    @Test
    fun aLengthAndATimeAgoTakeTheirLargestUnits() {
        assertEquals("1 h 5 min", detailsDuration(3900.0, words))
        assertEquals("2 min 5 s", detailsDuration(125.0, words))
        assertEquals("2 min", detailsDuration(120.0, words))
        assertEquals("9 s", detailsDuration(9.4, words))
        assertEquals("just now", detailsAgo(30.0, words))
        assertEquals("5 min ago", detailsAgo(330.0, words))
        assertEquals("3 h ago", detailsAgo(3.5 * 3600, words))
        assertEquals("2 d ago", detailsAgo(2.2 * 86400, words))
    }

    @Test
    fun aDateIsWrittenInThePagesLanguage() {
        val at = 1_765_237_140.0
        assertEquals("12月8日 23:39", detailsDateTime(at, "zh-CN", ZoneOffset.UTC))
        assertEquals("Dec 8, 23:39", detailsDateTime(at, "en", ZoneOffset.UTC))
        assertEquals("12月8日 23:39", detailsDateTime(at, "zh-TW", ZoneOffset.UTC))
        assertEquals("12月8日 23:39", detailsDateTime(at, "ja", ZoneOffset.UTC))
        assertEquals("12월 8일 23:39", detailsDateTime(at, "ko", ZoneOffset.UTC))
        assertEquals("8 Dez. 23:39", detailsDateTime(at, "de", ZoneOffset.UTC))
        assertEquals("23:39", detailsClock(at, ZoneOffset.UTC))
    }

    @Test
    fun aPathsTitleNamesItsNodeItsLinkOrItsIpVersion() {
        val paths = listOf(
            HubPath("sakurafrp", "frp.example:1", node = "Tokyo 3"),
            HubPath("netbird", "100.72.4.1:8443", link = "p2p"),
            HubPath("direct", "[2001:db8::1]:8443", ipVersion = 6),
        )
        assertEquals("SakuraFrp · Tokyo 3", detailsPathTitle("sakurafrp", paths, words))
        assertEquals("NetBird · peer to peer", detailsPathTitle("netbird", paths, words))
        assertEquals("Direct · IPv6", detailsPathTitle("direct", paths, words))
        assertEquals("quic", detailsPathTitle("quic", paths, words))
    }

    @Test
    fun anAppIsNamedWithItsMachineOrAloneWhereTheHubNamesNone() {
        assertEquals("Gitea · nas", detailsAppLabel("Gitea", "nas"))
        assertEquals("Gitea", detailsAppLabel("Gitea", ""))
    }

    @Test
    fun aResultsDotFollowsTheRoundsResultsTable() {
        assertEquals(DotTone.OK, detailsResultTone("won"))
        assertEquals(DotTone.OK, detailsResultTone("closed"))
        assertEquals(DotTone.BAD, detailsResultTone("no_answer"))
        assertEquals(DotTone.BAD, detailsResultTone("refused"))
        assertEquals(DotTone.OFF, detailsResultTone("switched_off"))
    }
}
