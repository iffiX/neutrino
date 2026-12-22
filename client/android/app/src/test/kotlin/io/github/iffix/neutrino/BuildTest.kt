package io.github.iffix.neutrino

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class BuildTest {
    @Test
    fun aBuildWithoutTheReleaseSitesNamesNone() {
        assertEquals("", BuildConfig.RELEASE_SITES)
        assertEquals(emptyList<ReleaseSite>(), CLIENT_RELEASE_SITES)
    }

    @Test
    fun aStampNamesEachSiteByItsTwoAddressesInOrder() {
        val stamp =
            "https://github.com/iffiX/neutrino/releases/download/{tag}/ " +
                "https://github.com/iffiX/neutrino/releases/latest/download/latest.json " +
                "https://cnb.cool/iffi-X/neutrino/-/releases/download/{tag}/ " +
                "https://cnb.cool/iffi-X/neutrino/-/git/raw/main/latest.json"

        assertEquals(
            listOf(
                ReleaseSite(
                    "https://github.com/iffiX/neutrino/releases/download/{tag}/",
                    "https://github.com/iffiX/neutrino/releases/latest/download/latest.json",
                ),
                ReleaseSite(
                    "https://cnb.cool/iffi-X/neutrino/-/releases/download/{tag}/",
                    "https://cnb.cool/iffi-X/neutrino/-/git/raw/main/latest.json",
                ),
            ),
            releaseSitesOf(stamp),
        )
    }

    @Test
    fun theAppLinksItsSourceOnGitHubAlone() {
        assertEquals("https://github.com/iffiX/neutrino", CLIENT_SOURCE_URL)
        assertEquals("https://github.com/iffiX/neutrino/blob", CLIENT_BLOB_URL)
        val sources = RepositoryFiles.file("client/android/app/src/main/kotlin")
        val mentions = sources.walkTopDown().filter { it.isFile && it.readText().contains("cnb.cool") }
        assertEquals(emptyList<String>(), mentions.map { it.name }.toList())
    }

    @Test
    fun theEnginesRunFromTheMainSourceSet() {
        val sources = RepositoryFiles.file("client/android/app/src")
        assertTrue(sources.resolve("main/kotlin/io/github/iffix/neutrino/overlay/ProgramOverlayEngine.kt").isFile)
        assertEquals(listOf("main", "test"), sources.list()?.sorted())
    }
}
