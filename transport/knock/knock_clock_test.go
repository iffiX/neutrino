package knock

import (
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
	"time"
)

// handClock is a clock a test moves by hand.
type handClock struct{ now time.Time }

func (c *handClock) read() time.Time { return c.now }

// TestKnockClockFollowsItsClock checks that a clock moving on gives its own
// time and stores the latest one.
func TestKnockClockFollowsItsClock(t *testing.T) {
	path := filepath.Join(t.TempDir(), KnockTimeFileName)
	clock := &handClock{now: time.Unix(1_800_000_000, 0)}
	knock := NewKnockClock(path, clock.read)
	if got := knock.Next(); got != clock.now.UnixNano() {
		t.Fatalf("first time %d, want the clock's %d", got, clock.now.UnixNano())
	}
	clock.now = clock.now.Add(time.Second)
	if got := knock.Next(); got != clock.now.UnixNano() {
		t.Fatalf("second time %d, want the clock's %d", got, clock.now.UnixNano())
	}
	if stored := readStored(t, path); stored != clock.now.UnixNano() {
		t.Fatalf("stored %d, want %d", stored, clock.now.UnixNano())
	}
}

// TestKnockClockNeverGoesBack checks that a clock set back, or one that
// gives the same time twice, gives one past the last time.
func TestKnockClockNeverGoesBack(t *testing.T) {
	cases := []struct {
		name string
		move time.Duration
	}{
		{"set back 14 hours", -14 * time.Hour},
		{"set back a second", -time.Second},
		{"the same time again", 0},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			clock := &handClock{now: time.Unix(1_800_000_000, 0)}
			knock := NewKnockClock(filepath.Join(t.TempDir(), KnockTimeFileName), clock.read)
			first := knock.Next()
			clock.now = clock.now.Add(c.move)
			second := knock.Next()
			third := knock.Next()
			if second != first+1 || third != first+2 {
				t.Fatalf("times %d, %d, %d after %d: want one past each", first, second, third, c.move)
			}
		})
	}
}

// TestKnockClockKeepsTheOrderAcrossARestart checks that a new clock on the
// same file, as a restarted transport makes, goes on after the stored time
// while its clock is behind it.
func TestKnockClockKeepsTheOrderAcrossARestart(t *testing.T) {
	path := filepath.Join(t.TempDir(), KnockTimeFileName)
	clock := &handClock{now: time.Unix(1_800_000_000, 0)}
	first := NewKnockClock(path, clock.read).Next()
	clock.now = clock.now.Add(-14 * time.Hour)
	restarted := NewKnockClock(path, clock.read)
	if got := restarted.Next(); got != first+1 {
		t.Fatalf("after a restart %d, want %d", got, first+1)
	}
	clock.now = time.Unix(1_900_000_000, 0)
	if got := restarted.Next(); got != clock.now.UnixNano() {
		t.Fatalf("once the clock passed the stored time %d, want the clock's %d", got, clock.now.UnixNano())
	}
}

// TestKnockClockReadsTheFileBeforeEachKnock checks that two clocks on one
// file, the agent's service and a command beside it, share one order.
func TestKnockClockReadsTheFileBeforeEachKnock(t *testing.T) {
	path := filepath.Join(t.TempDir(), KnockTimeFileName)
	clock := &handClock{now: time.Unix(1_800_000_000, 0)}
	service := NewKnockClock(path, clock.read)
	command := NewKnockClock(path, clock.read)
	first := service.Next()
	second := command.Next()
	third := service.Next()
	if second != first+1 || third != first+2 {
		t.Fatalf("times %d, %d, %d: want each one past the last", first, second, third)
	}
}

// TestKnockClockWithoutAFile checks the clock of an empty path, and that an
// unreadable or unwritable file keeps the order in memory.
func TestKnockClockWithoutAFile(t *testing.T) {
	cases := []struct {
		name string
		path func(t *testing.T) string
	}{
		{"no path", func(*testing.T) string { return "" }},
		{"a missing directory", func(t *testing.T) string {
			return filepath.Join(t.TempDir(), "missing", KnockTimeFileName)
		}},
		{"a file that is not a number", func(t *testing.T) string {
			path := filepath.Join(t.TempDir(), KnockTimeFileName)
			if err := os.WriteFile(path, []byte("garbage"), 0o600); err != nil {
				t.Fatal(err)
			}
			return path
		}},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			clock := &handClock{now: time.Unix(1_800_000_000, 0)}
			knock := NewKnockClock(c.path(t), clock.read)
			first := knock.Next()
			clock.now = clock.now.Add(-time.Hour)
			if first != time.Unix(1_800_000_000, 0).UnixNano() || knock.Next() != first+1 {
				t.Fatal("the clock did not keep its order in memory")
			}
		})
	}
}

func readStored(t *testing.T, path string) int64 {
	t.Helper()
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	stored, err := strconv.ParseInt(strings.TrimSpace(string(data)), 10, 64)
	if err != nil {
		t.Fatal(err)
	}
	return stored
}
