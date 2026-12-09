package io.github.iffix.neutrino.update

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ReleaseFilesTest {
    private val digest = "ab".repeat(32)

    @Test
    fun latestJsonNamesATagAndAVersion() {
        assertEquals(
            "v0.7.0" to "0.7.0",
            ReleaseFiles.latestOf("""{"tag": "v0.7.0", "version": "0.7.0"}""".toByteArray()),
        )
        assertNull(ReleaseFiles.latestOf("""{"tag": "v0.7.0"}""".toByteArray()))
        assertNull(ReleaseFiles.latestOf("<html>".toByteArray()))
    }

    @Test
    fun aVersionIsNewerByItsNumbersAndNoneIsNewerThanADevBuild() {
        assertTrue(ReleaseFiles.isNewer("0.7.0", "0.6.9"))
        assertTrue(ReleaseFiles.isNewer("0.10.0", "0.9.9"))
        assertFalse(ReleaseFiles.isNewer("0.7.0", "0.7.0"))
        assertFalse(ReleaseFiles.isNewer("0.6.0", "0.7.0"))
        assertFalse(ReleaseFiles.isNewer("0.8.0", "0.7.0+dev"))
        assertFalse(ReleaseFiles.isNewer("0.8.0", "dev"))
        assertFalse(ReleaseFiles.isNewer("next", "0.7.0"))
    }

    @Test
    fun aChecksumListGivesEachFilesDigest() {
        val sums = "$digest  neutrino-client-0.7.0-android.apk\n${"cd".repeat(32)} *latest.json\n"
        assertTrue(ReleaseFiles.isListing(sums))
        assertFalse(ReleaseFiles.isListing("<html>not found</html>"))
        assertFalse(ReleaseFiles.isListing(""))
        assertEquals(digest, ReleaseFiles.digestOf(sums, "neutrino-client-0.7.0-android.apk"))
        assertEquals("cd".repeat(32), ReleaseFiles.digestOf(sums, "latest.json"))
        assertNull(ReleaseFiles.digestOf(sums, "neutrino-client-0.7.0-ios.ipa"))
    }

    @Test
    fun sitesAreRankedHalfBySpeedHalfByLatencyAndASilentSiteIsLeftOut() {
        val ranked = ReleaseFiles.rank(
            listOf(
                SiteProbe("github", 1_000_000.0, 300.0),
                SiteProbe("cnb", 4_000_000.0, 40.0),
                SiteProbe("down", null, null),
            ),
        )
        assertEquals(listOf("cnb", "github"), ranked)
        assertEquals(emptyList<String>(), ReleaseFiles.rank(listOf(SiteProbe("down", null, null))))
    }
}
