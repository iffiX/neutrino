package io.github.iffix.neutrino

import org.junit.Assert.assertEquals
import org.junit.Test

class ConstantsTest {
    private fun pinnedTag(script: String, name: String): String {
        val text = RepositoryFiles.text("packaging/$script")
        return Regex("""$name = "v?([0-9.]+)"""").find(text)?.groupValues?.get(1)
            ?: throw AssertionError("$script pins no $name")
    }

    @Test
    fun theAboutScreenNamesTheCoresTheBuildScriptsPin() {
        val versions = CLIENT_CARRIED_CORES.associate { (name, version, _) -> name to version }
        assertEquals(pinnedTag("build/build_core_netbird.py", "NETBIRD_MOBILE_TAG"), versions["NetBird"])
        assertEquals(pinnedTag("build/build_core_easytier.py", "EASYTIER_MOBILE_TAG"), versions["EasyTier"])
        assertEquals(pinnedTag("build/build_core_rustdesk.py", "RUSTDESK_MOBILE_TAG"), versions[CLIENT_RUSTDESK_CORE])
        val tailscale = RepositoryFiles.text("hub/neutrino_hub/modules/tailscale/constants.py")
        assertEquals(
            Regex("""TAILSCALE_VERSION = "([0-9.]+)"""").find(tailscale)?.groupValues?.get(1),
            versions["Tailscale"],
        )
    }

    @Test
    fun theRustDeskSourceLinkNamesThePinnedTag() {
        val tag = pinnedTag("build/build_core_rustdesk.py", "RUSTDESK_MOBILE_TAG")
        assertEquals("https://github.com/rustdesk/rustdesk/tree/$tag", CLIENT_RUSTDESK_SOURCE_URL)
    }

    @Test
    fun everyCoreLinksItsPinnedSourceAndPatch() {
        val netbird = CLIENT_CARRIED_CORES.single { it.name == "NetBird" }
        val easytier = CLIENT_CARRIED_CORES.single { it.name == "EasyTier" }
        val rustdesk = CLIENT_CARRIED_CORES.single { it.name == CLIENT_RUSTDESK_CORE }
        val tailscale = CLIENT_CARRIED_CORES.single { it.name == "Tailscale" }
        assertEquals("https://github.com/tailscale/tailscale/tree/v${tailscale.version}", tailscale.sourceUrl)
        assertEquals("https://github.com/netbirdio/netbird/tree/v${netbird.version}", netbird.sourceUrl)
        assertEquals("https://github.com/EasyTier/EasyTier/tree/v${easytier.version}", easytier.sourceUrl)
        assertEquals(CLIENT_RUSTDESK_SOURCE_URL, rustdesk.sourceUrl)
        for (core in CLIENT_CARRIED_CORES) {
            val patch = "packaging/build/build_core_${core.name.lowercase()}.patch"
            val hasPatch = RepositoryFiles.file(patch).exists()
            assertEquals(core.name, hasPatch, core.patchUrl.isNotEmpty())
            if (hasPatch) assertEquals("{blob}/v{version}/$patch", core.patchUrl)
        }
    }

    @Test
    fun theAboutScreenNamesTheTransportsGoModulesAtTheVersionsGoModPins() {
        val goMod = RepositoryFiles.text("transport/go.mod")
        for (module in CLIENT_TRANSPORT_MODULES) {
            val path = if (module.name.startsWith("golang.org/")) module.name else "github.com/${module.name}"
            val pinned = Regex("""(?m)^\s*$path(?:/v\d+)? v([0-9.]+)""").find(goMod)?.groupValues?.get(1)
            assertEquals(module.name, pinned, module.version)
            assertEquals(module.name, true, module.sourceUrl.endsWith("v${module.version}"))
        }
    }

    @Test
    fun theDesktopTimingsAreTheSame() {
        val desktop = RepositoryFiles.text("client/desktop/neutrino_client/constants.py")
        for ((name, value) in listOf(
            "CLIENT_BACKOFF_MIN_S" to CLIENT_BACKOFF_MIN_S,
            "CLIENT_BACKOFF_MAX_S" to CLIENT_BACKOFF_MAX_S,
            "CLIENT_REPORT_INTERVAL_S" to CLIENT_REPORT_INTERVAL_S,
            "CLIENT_STREAM_TIMEOUT_S" to CLIENT_STREAM_TIMEOUT_S,
        )) {
            val pinned = Regex("""(?m)^$name = (\d+)""").find(desktop)?.groupValues?.get(1)?.toLong()
            assertEquals(name, pinned, value)
        }
    }

    @Test
    fun theUpdatesApkIsTheNameTheReleaseGivesIt() {
        val packaging = RepositoryFiles.text("packaging/shared/constants.py")
        val pattern = Regex(""""apk": "([^"]+)"""").find(packaging)?.groupValues?.get(1)
        val name = Regex("""(?m)^PACKAGING_CLIENT_PACKAGE = "([^"]+)"""").find(packaging)?.groupValues?.get(1)
        assertEquals(
            pattern?.replace("{name}", name.orEmpty())?.replace("{suffix}", ""),
            CLIENT_UPDATE_APK_NAME,
        )
    }

    @Test
    fun thePathTestsFiguresAreTheDesktopsAndTheTransports() {
        assertEquals(listOf(1, 10, 100), PATH_TEST_TRAFFIC_MB)
        assertEquals(10, PATH_TEST_TRAFFIC_DEFAULT_MB)
        assertEquals(3000L, PATH_TEST_ROUND_TRIP_TIMEOUT_MS)
        assertEquals(200, PATH_TEST_IDLE_ROUND_TRIPS)
        assertEquals(10L, PATH_TEST_LOAD_S)
        assertEquals("neutrino-path-test/1", PATH_TEST_REPORT_FORMAT)
    }
}
