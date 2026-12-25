import XCTest

@testable import Neutrino

final class ClientSettingsStoreTests: XCTestCase {
    func testALanguageTagReadsAsTheLanguageItNames() {
        let tags = [
            "zh": "zh-CN", "zh-Hans-CN": "zh-CN", "zh-Hans-SG": "zh-CN", "zh-Hant-TW": "zh-TW",
            "zh-Hant-HK": "zh-TW", "zh-TW": "zh-TW", "zh-MO": "zh-TW", "ja-JP": "ja", "ko-KR": "ko",
            "tr-TR": "tr", "ru-RU": "ru", "de-AT": "de", "en-GB": "en", "pt-BR": "en", "": "en",
        ]
        for (tag, language) in tags {
            XCTAssertEqual(ClientSettingsStore.language(forTag: tag), language, tag)
        }
    }

    func testAKeptLanguageTheClientOffersIsKept() throws {
        let defaults = try XCTUnwrap(UserDefaults(suiteName: "ClientSettingsStoreTests"))
        defaults.removePersistentDomain(forName: "ClientSettingsStoreTests")
        let store = ClientSettingsStore(defaults: defaults)
        store.save(ClientSettings(language: "ko", theme: "dark"))
        XCTAssertEqual(store.settings.language, "ko")
    }
}
