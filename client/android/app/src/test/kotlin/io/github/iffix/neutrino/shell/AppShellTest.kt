package io.github.iffix.neutrino.shell

import io.github.iffix.neutrino.channel.HubJoin
import org.junit.Assert.assertEquals
import org.junit.Test

class AppShellTest {
    @Test
    fun aLinkClearsTheLastJoinsOutcome() {
        var cleared = 0
        clearJoinForLink(HubJoin()) { cleared++ }
        assertEquals(1, cleared)
    }

    @Test
    fun aLinkLeavesAJoinThatRunsAsItIs() {
        var cleared = 0
        clearJoinForLink(HubJoin(isJoining = true)) { cleared++ }
        assertEquals(0, cleared)
    }
}
