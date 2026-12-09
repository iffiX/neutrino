package relay

import (
	"errors"
	"testing"
	"time"
)

// handClocks are a wall clock and a monotonic clock a test moves by hand.
type handClocks struct {
	wall      time.Time
	monotonic time.Duration
}

func (c *handClocks) run(d time.Duration) {
	c.wall = c.wall.Add(d)
	c.monotonic += d
}

func (c *handClocks) watch() *ClockWatch {
	return newClockWatch(func() time.Time { return c.wall }, func() time.Duration { return c.monotonic })
}

// TestClockWatchJump checks the jump between two readings: none while both
// clocks run together, the setting's size forward and back.
func TestClockWatchJump(t *testing.T) {
	clocks := &handClocks{wall: time.Unix(1_800_000_000, 0)}
	watch := clocks.watch()
	clocks.run(5 * time.Second)
	if jump := watch.Jump(); jump != 0 {
		t.Fatalf("jump %v while both clocks ran", jump)
	}
	clocks.wall = clocks.wall.Add(14 * time.Hour)
	clocks.run(time.Second)
	if jump := watch.Jump(); jump != 14*time.Hour {
		t.Fatalf("jump %v, want 14h", jump)
	}
	clocks.wall = clocks.wall.Add(-14 * time.Hour)
	if jump := watch.Jump(); jump != -14*time.Hour {
		t.Fatalf("jump %v, want -14h", jump)
	}
	if jump := watch.Jump(); jump != 0 {
		t.Fatalf("jump %v at a reading with no move", jump)
	}
}

// TestHubClockSetEndsAgentSessions checks that a setting of the hub's clock
// ends every agent's session with clock_set and keeps a client's, and that
// a difference under RelayClockJumpMin ends none.
func TestHubClockSetEndsAgentSessions(t *testing.T) {
	cases := []struct {
		name    string
		set     time.Duration
		isEnded bool
	}{
		{"forward 14 hours", 14 * time.Hour, true},
		{"back 14 hours", -14 * time.Hour, true},
		{"forward at the least", RelayClockJumpMin, true},
		{"under the least", RelayClockJumpMin - time.Millisecond, false},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			hub := newTestHub(t)
			address := hub.listen(t)
			_, agentID := newPeer(t, hub, "dev7", "agent").admit(t, hub, address, "dev7")
			_, clientID := newPeer(t, hub, "cli7", "client").admit(t, hub, address, "cli7")
			clocks := &handClocks{wall: time.Unix(1_800_000_000, 0)}
			hub.hub.clock = clocks.watch()
			clocks.run(time.Second)
			hub.hub.checkClock()
			if _, err := hub.hub.Session(agentID); err != nil {
				t.Fatal("a clock that ran on ended the agent's session")
			}
			clocks.wall = clocks.wall.Add(c.set)
			clocks.run(time.Second)
			hub.hub.checkClock()
			_, err := hub.hub.Session(agentID)
			if isEnded := errors.Is(err, ErrSessionUnknown); isEnded != c.isEnded {
				t.Fatalf("agent session ended %v, want %v", isEnded, c.isEnded)
			}
			if _, err := hub.hub.Session(clientID); err != nil {
				t.Fatal("the client's session ended")
			}
			if !c.isEnded {
				return
			}
			ended := hub.python.waitEvent(t, "session_end")
			if ended["session"] != agentID || ended["reason"] != EndClockSet {
				t.Fatalf("ended %v", ended)
			}
			if len(hub.lines.named("clock_set")) != 1 {
				t.Fatalf("clock_set lines %v", hub.lines.named("clock_set"))
			}
		})
	}
}
