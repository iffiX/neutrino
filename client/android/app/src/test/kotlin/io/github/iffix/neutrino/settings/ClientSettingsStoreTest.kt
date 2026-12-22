package io.github.iffix.neutrino.settings

import io.github.iffix.neutrino.FakeSharedPreferences
import org.junit.Assert.assertEquals
import org.junit.Test

class ClientSettingsStoreTest {
    @Test
    fun aFreshStoreFollowsThePhonesLanguage() {
        val store = ClientSettingsStore(FakeSharedPreferences(), phoneLanguage = "zh-CN")
        assertEquals(ClientSettings("zh-CN", "system"), store.settings.value)
    }

    @Test
    fun savedSettingsAreInForceAndKept() {
        val preferences = FakeSharedPreferences()
        ClientSettingsStore(preferences, phoneLanguage = "en").save(ClientSettings("zh-CN", "light"))
        val again = ClientSettingsStore(preferences, phoneLanguage = "en")
        assertEquals(ClientSettings("zh-CN", "light"), again.settings.value)
    }

    @Test
    fun subnetRoutesAreAcceptedUntilTurnedOff() {
        val preferences = FakeSharedPreferences()
        val store = ClientSettingsStore(preferences, phoneLanguage = "en")
        assertEquals(true, store.settings.value.isOverlayRoutesAccepted)
        store.save(store.settings.value.copy(isOverlayRoutesAccepted = false))
        assertEquals(
            false,
            ClientSettingsStore(preferences, phoneLanguage = "en").settings.value.isOverlayRoutesAccepted,
        )
        assertEquals(false, preferences.getBoolean("is_overlay_routes_accepted", true))
    }

    @Test
    fun aSavedValueOutsideItsListIsKeptAsTheDefault() {
        val store = ClientSettingsStore(FakeSharedPreferences(), phoneLanguage = "en")
        store.save(ClientSettings("xx", "neon"))
        assertEquals(ClientSettings("en", "system"), store.settings.value)
    }
}
