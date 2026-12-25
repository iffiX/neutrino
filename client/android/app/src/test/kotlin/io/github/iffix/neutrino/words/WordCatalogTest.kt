package io.github.iffix.neutrino.words

import io.github.iffix.neutrino.CLIENT_HUB_CODES
import io.github.iffix.neutrino.CLIENT_LANGUAGES
import io.github.iffix.neutrino.CLIENT_REACHED_THROUGH
import io.github.iffix.neutrino.CLIENT_REFUSAL_CODE_BINDING_UNKNOWN
import io.github.iffix.neutrino.CLIENT_REFUSAL_CODE_DISABLED
import io.github.iffix.neutrino.CLIENT_REFUSAL_CODE_HUB_UNREACHABLE
import io.github.iffix.neutrino.CLIENT_THEMES
import io.github.iffix.neutrino.RepositoryFiles
import io.github.iffix.neutrino.channel.HubWaitReason
import io.github.iffix.neutrino.shell.AppScreen
import io.github.iffix.neutrino.terminal.TerminalPhase
import io.github.iffix.neutrino.terminal.TerminalTab
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class WordCatalogTest {
    private fun desktop(language: String) =
        WordCatalog.flatten(RepositoryFiles.text("client/desktop/frontend/locales/$language.json"))

    private fun app(language: String) =
        WordCatalog.flatten(RepositoryFiles.text("client/android/app/src/main/assets/locales/app/$language.json"))

    private fun catalog(language: String) = WordCatalog(desktop(language) + app(language))

    @Test
    fun flattenJoinsNestedKeysWithDots() {
        val flat = WordCatalog.flatten("""{"ui": {"a": "A", "name": {"en": "English"}}, "code": {"x": "X"}}""")
        assertEquals(mapOf("ui.a" to "A", "ui.name.en" to "English", "code.x" to "X"), flat)
    }

    @Test(expected = IllegalArgumentException::class)
    fun flattenRefusesAnythingButAnObject() {
        WordCatalog.flatten("[1, 2]")
    }

    @Test
    fun wordFillsItsParameters() {
        val words = WordCatalog(mapOf("ui.hub_software" to "runs {software}"))
        assertEquals(
            "runs neutrino_hub/0.5.0",
            words.word("ui.hub_software", mapOf("software" to "neutrino_hub/0.5.0")),
        )
    }

    @Test
    fun aMissingKeyReadsAsItself() {
        assertEquals("ui.nothing", WordCatalog(emptyMap()).word("ui.nothing"))
    }

    @Test
    fun aRefusalIsWordedByItsCodeOrShownAsTheCode() {
        val words = WordCatalog(mapOf("code.client_disabled" to "the hub has switched this client off"))
        assertEquals("the hub has switched this client off", words.refusal("client_disabled"))
        assertEquals("some_new_code", words.refusal("some_new_code"))
    }

    @Test
    fun theAppsKeysAreTheSameInEveryLanguage() {
        for (language in CLIENT_LANGUAGES) {
            assertEquals(language, app("en").keys, app(language).keys)
        }
    }

    @Test
    fun aKeyTheLanguageLacksReadsInEnglish() {
        val files = mapOf(
            "locales/desktop/en.json" to """{"ui.a": "A", "ui.b": "B"}""",
            "locales/app/en.json" to """{"ui": {"c": "C"}}""",
            "locales/desktop/ja.json" to """{"ui.a": "エー"}""",
            "locales/app/ja.json" to "{}",
        )
        val words = WordCatalog.layered("ja") { files.getValue(it) }
        assertEquals(listOf("エー", "B", "C"), listOf(words.word("ui.a"), words.word("ui.b"), words.word("ui.c")))
        assertEquals("ui.d", words.word("ui.d"))
    }

    @Test
    fun theAppAddsNoKeyTheDesktopAlreadyHas() {
        for (language in CLIENT_LANGUAGES) {
            val shared = app(language).keys intersect desktop(language).keys
            assertTrue("shared keys in $language: $shared", shared.isEmpty())
        }
    }

    @Test
    fun everyScreenTitleAndBarLabelIsWordedInEveryLanguage() {
        for (language in CLIENT_LANGUAGES) {
            val words = catalog(language)
            for (screen in AppScreen.entries) {
                assertTrue("${screen.titleKey} in $language", words.has(screen.titleKey))
                assertTrue("${screen.barKey} in $language", words.has(screen.barKey))
            }
        }
    }

    @Test
    fun everyLanguageAndThemeHasItsName() {
        for (language in CLIENT_LANGUAGES) {
            val words = catalog(language)
            for (name in CLIENT_LANGUAGES) assertTrue(words.has("ui.language_name.$name"))
            for (theme in CLIENT_THEMES) assertTrue(words.has("ui.theme_name.$theme"))
        }
    }

    @Test
    fun everyCodeTheHubMaySendIsWordedInEveryLanguage() {
        for (language in CLIENT_LANGUAGES) {
            val words = catalog(language)
            for (code in CLIENT_HUB_CODES) assertTrue("code.$code in $language", words.has("code.$code"))
        }
    }

    @Test
    fun everyCodeTheAppRefusesWithIsWordedInEveryLanguage() {
        val sources = RepositoryFiles.file("client/android/app/src/main/kotlin").walkTopDown().filter {
            it.extension ==
                "kt"
        }
        val pattern = Regex("refused\\(\\s*\"([a-z_]+)\"")
        val codes = sources.flatMap { file -> pattern.findAll(file.readText()).map { it.groupValues[1] } }.toSet()
        assertTrue(codes.size > 10)
        for (language in CLIENT_LANGUAGES) {
            val words = catalog(language)
            for (code in codes) assertTrue("code.$code in $language", words.has("code.$code"))
        }
    }

    @Test
    fun aTakenLocalPortIsWordedByTheDesktopsCatalog() {
        for (language in CLIENT_LANGUAGES) {
            assertTrue("code.port_taken" !in app(language))
            assertEquals(desktop(language)["code.port_taken"], catalog(language).word("code.port_taken"))
        }
        assertEquals(
            "Local port 28080 is in use; give this entry another in Configure.",
            catalog("en").refusal("port_taken", mapOf("port" to 28080)),
        )
    }

    @Test
    fun everyWayInIsWordedInEveryLanguage() {
        for (language in CLIENT_LANGUAGES) {
            val words = catalog(language)
            for (way in CLIENT_REACHED_THROUGH) assertTrue("ui.through.$way in $language", words.has("ui.through.$way"))
            assertTrue("ui.through.relay in $language", !words.has("ui.through.relay"))
            assertEquals("SakuraFrp", words.word("ui.through.sakurafrp"))
            assertEquals("OpenFrp", words.word("ui.through.openfrp"))
            assertEquals("ChmlFrp", words.word("ui.through.chmlfrp"))
        }
        assertEquals(
            listOf(
                "lan",
                "netbird",
                "easytier",
                "tailscale",
                "ssh_relay",
                "frps",
                "direct",
                "sakurafrp",
                "openfrp",
                "chmlfrp",
                "cloudflare",
            ),
            CLIENT_REACHED_THROUGH,
        )
        assertEquals("SSH relay", catalog("en").word("ui.through.ssh_relay"))
        assertEquals("SSH 中继", catalog("zh-CN").word("ui.through.ssh_relay"))
        val way = mapOf("way" to catalog("en").word("ui.through.direct"))
        assertEquals("Connected · Direct", catalog("en").word("ui.state.connected_through", way))
        val chinese = mapOf("way" to catalog("zh-CN").word("ui.through.direct"))
        assertEquals("已连接 · 直连", catalog("zh-CN").word("ui.state.connected_through", chinese))
    }

    @Test
    fun everyWaitingReasonIsWordedInEveryLanguageAndTheOldStateWordsAreGone() {
        for (language in CLIENT_LANGUAGES) {
            val words = catalog(language)
            for (reason in HubWaitReason.entries) {
                assertTrue("ui.state.${reason.wireName} in $language", words.has("ui.state.${reason.wireName}"))
            }
            assertTrue(words.has("ui.action.retry_in"))
            assertFalse(words.has("ui.state.down"))
            assertFalse(words.has("ui.state.pending"))
        }
        assertEquals("retrying in 5 s", catalog("en").word("ui.action.retry_in", mapOf("s" to 5)))
        assertEquals("5 秒后重试", catalog("zh-CN").word("ui.action.retry_in", mapOf("s" to 5)))
    }

    @Test
    fun everyTerminalStatusIsWordedInEveryLanguage() {
        val tab = TerminalTab("s1", "b1", "d1", "box")
        val keys = listOf(
            tab.copy(phase = TerminalPhase.DETACHED),
            tab.copy(phase = TerminalPhase.ENDED),
            tab.copy(phase = TerminalPhase.ENDED, hubEnd = CLIENT_REFUSAL_CODE_DISABLED),
            tab.copy(phase = TerminalPhase.ENDED, hubEnd = CLIENT_REFUSAL_CODE_BINDING_UNKNOWN),
            tab.copy(phase = TerminalPhase.ENDED, hubEnd = CLIENT_REFUSAL_CODE_BINDING_UNKNOWN, isShared = true),
            tab.copy(phase = TerminalPhase.ENDED, hubEnd = CLIENT_REFUSAL_CODE_HUB_UNREACHABLE),
        ).mapNotNull { it.statusKey }
        assertEquals(6, keys.toSet().size)
        for (language in CLIENT_LANGUAGES) {
            for (key in keys) assertTrue("$key in $language", catalog(language).has(key))
        }
        assertEquals(
            "The hub has switched this client off, and this terminal has ended.",
            catalog("en").word("ui.terminal.disabled"),
        )
        assertEquals("已断开，正在等待中枢", catalog("zh-CN").word("ui.terminal.detached"))
        assertEquals("已断开，这个终端已结束。", catalog("zh-CN").word("ui.terminal.detached_ended"))
        assertEquals(
            "The hub has no record of this client; this terminal still runs on its machine.",
            catalog("en").word("ui.terminal.unknown_device_running"),
        )
    }

    @Test
    fun hasSaysWhetherAKeyIsThere() {
        val words = WordCatalog(mapOf("ui.a" to "A"))
        assertTrue(words.has("ui.a"))
        assertFalse(words.has("ui.b"))
    }
}
