package relay

import "time"

// ClockWatch finds a setting of the system's clock: between two readings,
// how far the wall clock moved against how far the monotonic clock moved.
// One goroutine reads it.
type ClockWatch struct {
	wall          func() time.Time
	monotonic     func() time.Duration
	lastWall      time.Time
	lastMonotonic time.Duration
}

// NewClockWatch makes a watch on the system's clocks, its first reading
// taken now.
func NewClockWatch() *ClockWatch {
	origin := time.Now()
	return newClockWatch(
		func() time.Time { return time.Now().Round(0) },
		func() time.Duration { return time.Since(origin) },
	)
}

// newClockWatch makes a watch on the clocks given: wall with no monotonic
// reading, and monotonic as the time since a fixed origin.
func newClockWatch(wall func() time.Time, monotonic func() time.Duration) *ClockWatch {
	return &ClockWatch{wall: wall, monotonic: monotonic, lastWall: wall(), lastMonotonic: monotonic()}
}

// Jump takes a new reading and returns how much further the wall clock
// moved than the monotonic clock since the last one, negative for a clock
// set back.
func (w *ClockWatch) Jump() time.Duration {
	wall, monotonic := w.wall(), w.monotonic()
	jump := wall.Sub(w.lastWall) - (monotonic - w.lastMonotonic)
	w.lastWall, w.lastMonotonic = wall, monotonic
	return jump
}
