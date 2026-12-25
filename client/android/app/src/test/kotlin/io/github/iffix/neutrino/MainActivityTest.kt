package io.github.iffix.neutrino

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class MainActivityTest {
    @Test
    fun aViewIntentOfAJoinLinkCarriesTheLink() {
        val link = "neutrino://enroll/eJyrVkpKLEpRslJQqgUAEo0DXQ"
        assertEquals(link, joinLinkOf("android.intent.action.VIEW", link))
    }

    @Test
    fun anyOtherIntentCarriesNoLink() {
        assertNull(joinLinkOf("android.intent.action.MAIN", null))
        assertNull(joinLinkOf("android.intent.action.MAIN", "neutrino://enroll/abc"))
        assertNull(joinLinkOf("android.intent.action.VIEW", "neutrino://other/abc"))
        assertNull(joinLinkOf("android.intent.action.VIEW", "https://example.com/enroll/abc"))
    }
}
