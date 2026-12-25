package io.github.iffix.neutrino.settings

import org.junit.Assert.assertEquals
import org.junit.Test

class ClientSettingsTest {
    @Test
    fun aChinesePhoneStartsInChinese() {
        assertEquals(ClientSettings("zh-CN", "system"), ClientSettings.fresh("zh-Hans-CN"))
    }

    @Test
    fun aPhoneInALanguageTheClientOffersStartsInIt() {
        assertEquals(ClientSettings("de", "system"), ClientSettings.fresh("de-DE"))
    }

    @Test
    fun anyOtherPhoneStartsInEnglish() {
        assertEquals(ClientSettings("en", "system"), ClientSettings.fresh("fr-FR"))
    }

    @Test
    fun aLanguageTagReadsAsTheLanguageItNames() {
        val tags = mapOf(
            "zh" to "zh-CN",
            "zh-CN" to "zh-CN",
            "zh-Hans-SG" to "zh-CN",
            "zh-TW" to "zh-TW",
            "zh-Hant-HK" to "zh-TW",
            "zh-MO" to "zh-TW",
            "ja-JP" to "ja",
            "ko-KR" to "ko",
            "tr-TR" to "tr",
            "ru-RU" to "ru",
            "de-AT" to "de",
            "en-GB" to "en",
            "pt-BR" to "en",
            "" to "en",
        )
        for ((tag, language) in tags) {
            assertEquals(tag, language, ClientSettings.languageForTag(tag))
        }
    }

    @Test
    fun aValueOutsideItsListBecomesTheDefault() {
        assertEquals(ClientSettings("en", "system"), ClientSettings("fr", "neon").cleaned())
    }

    @Test
    fun aValueInsideItsListIsKept() {
        assertEquals(ClientSettings("zh-CN", "light"), ClientSettings("zh-CN", "light").cleaned())
    }
}
