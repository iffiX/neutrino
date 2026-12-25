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
    fun theRoutesSwitchIsOffUntilTurnedOn() {
        val preferences = FakeSharedPreferences()
        val store = ClientSettingsStore(preferences, phoneLanguage = "en")
        assertEquals(false, store.settings.value.isOverlayRoutesWanted)
        store.save(store.settings.value.copy(isOverlayRoutesWanted = true))
        assertEquals(
            true,
            ClientSettingsStore(preferences, phoneLanguage = "en").settings.value.isOverlayRoutesWanted,
        )
        assertEquals(true, preferences.getBoolean("is_overlay_routes_wanted", false))
    }

    @Test
    fun theOldRoutesKeyIsIgnoredAndTheSwitchStartsOff() {
        val preferences = FakeSharedPreferences()
        preferences.edit().putBoolean("is_overlay_routes_accepted", true).apply()
        assertEquals(
            false,
            ClientSettingsStore(preferences, phoneLanguage = "en").settings.value.isOverlayRoutesWanted,
        )
    }

    @Test
    fun aRoutesSwitchSavedOnStaysOn() {
        val preferences = FakeSharedPreferences()
        preferences.edit().putBoolean("is_overlay_routes_wanted", true).apply()
        assertEquals(
            true,
            ClientSettingsStore(preferences, phoneLanguage = "en").settings.value.isOverlayRoutesWanted,
        )
    }

    @Test
    fun aSavedValueOutsideItsListIsKeptAsTheDefault() {
        val store = ClientSettingsStore(FakeSharedPreferences(), phoneLanguage = "en")
        store.save(ClientSettings("xx", "neon"))
        assertEquals(ClientSettings("en", "system"), store.settings.value)
    }
}
