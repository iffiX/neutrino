import Foundation

/// Where the language and the theme are kept: the app's own defaults.
final class ClientSettingsStore {
    private let defaults: UserDefaults

    /// Keep the settings in one defaults domain.
    ///
    /// - Parameter defaults: The domain.
    init(defaults: UserDefaults) {
        self.defaults = defaults
    }

    /// The settings as kept; the phone's language when it is one of the client's, and the system's palette.
    var settings: ClientSettings {
        let language = defaults.string(forKey: Client.settingsKeyLanguage).flatMap {
            Client.languages.contains($0) ? $0 : nil
        }
        let theme = defaults.string(forKey: Client.settingsKeyTheme).flatMap { Client.themes.contains($0) ? $0 : nil }
        return ClientSettings(language: language ?? Self.phoneLanguage(), theme: theme ?? Client.defaultTheme)
    }

    /// Keep new settings.
    ///
    /// - Parameter settings: The settings.
    func save(_ settings: ClientSettings) {
        defaults.set(settings.language, forKey: Client.settingsKeyLanguage)
        defaults.set(settings.theme, forKey: Client.settingsKeyTheme)
    }

    /// The client's language a phone's language tag asks for.
    ///
    /// - Parameter tag: A language tag, such as `zh-Hant-TW`, `zh-Hans-CN` or `de-AT`.
    /// - Returns: `zh-TW` for a Chinese tag naming Taiwan, Hong Kong, Macau or `Hant`, `zh-CN` for any other
    ///   Chinese tag, the language itself where the client offers it, else the default language.
    static func language(forTag tag: String) -> String {
        let parts = tag.lowercased().split(whereSeparator: { $0 == "-" || $0 == "_" }).map(String.init)
        let first = parts.first ?? ""
        if first == "zh" {
            return parts.contains(where: Client.traditionalChineseParts.contains) ? "zh-TW" : "zh-CN"
        }
        return Client.languages.contains(first) ? first : Client.defaultLanguage
    }

    private static func phoneLanguage() -> String {
        language(forTag: Locale.preferredLanguages.first ?? "")
    }
}
