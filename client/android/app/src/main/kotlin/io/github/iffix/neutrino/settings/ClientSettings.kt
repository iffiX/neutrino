package io.github.iffix.neutrino.settings

import io.github.iffix.neutrino.CLIENT_DEFAULT_LANGUAGE
import io.github.iffix.neutrino.CLIENT_DEFAULT_THEME
import io.github.iffix.neutrino.CLIENT_LANGUAGES
import io.github.iffix.neutrino.CLIENT_TRADITIONAL_CHINESE_PARTS
import io.github.iffix.neutrino.CLIENT_THEMES

/**
 * What a person chose on the settings screen.
 *
 * @property language One of [CLIENT_LANGUAGES].
 * @property theme One of [CLIENT_THEMES].
 * @property isOverlayRoutesAccepted Whether the app tries to take the subnet routes of the virtual
 *   network in use into the VPN.
 */
data class ClientSettings(val language: String, val theme: String, val isOverlayRoutesAccepted: Boolean = false) {
    /** The same settings with any value outside its list replaced by the default. */
    fun cleaned(): ClientSettings = copy(
        language = language.takeIf { it in CLIENT_LANGUAGES } ?: CLIENT_DEFAULT_LANGUAGE,
        theme = theme.takeIf { it in CLIENT_THEMES } ?: CLIENT_DEFAULT_THEME,
    )

    companion object {
        /**
         * The settings of a fresh install on a phone speaking [phoneLanguage].
         *
         * @param phoneLanguage The phone's language tag, such as `zh-CN` or `en-US`.
         * @return The phone's language as [languageForTag] names it, with the default theme and the
         *   routes switch off.
         */
        fun fresh(phoneLanguage: String): ClientSettings =
            ClientSettings(language = languageForTag(phoneLanguage), theme = CLIENT_DEFAULT_THEME)

        /**
         * The client's language a phone's language tag asks for.
         *
         * @param tag A language tag, such as `zh-Hant-TW`, `zh-CN` or `de-AT`.
         * @return `zh-TW` for a Chinese tag naming Taiwan, Hong Kong, Macau or `Hant`, `zh-CN` for any
         *   other Chinese tag, the language itself where the client offers it, else the default language.
         */
        fun languageForTag(tag: String): String {
            val parts = tag.lowercase().split('-', '_')
            return when {
                parts.first() == "zh" && parts.any { it in CLIENT_TRADITIONAL_CHINESE_PARTS } -> "zh-TW"
                parts.first() == "zh" -> "zh-CN"
                parts.first() in CLIENT_LANGUAGES -> parts.first()
                else -> CLIENT_DEFAULT_LANGUAGE
            }
        }
    }
}
