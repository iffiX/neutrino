package knock

import (
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"time"
)

// KnockClock gives each knock of a dialer its time in Unix nanoseconds: the
// clock's own, or one past the latest time it gave when the clock is not
// later. It stores the latest time in a file and reads the file again
// before each knock, so a restart and every process on the same file keep
// the order.
type KnockClock struct {
	path string
	now  func() time.Time

	// mu guards last.
	mu   sync.Mutex
	last int64
}

// NewKnockClock makes the clock of the file at path, reading the time from
// now, time.Now when nil. An empty path keeps the latest time in memory
// alone.
func NewKnockClock(path string, now func() time.Time) *KnockClock {
	if now == nil {
		now = time.Now
	}
	return &KnockClock{path: path, now: now}
}

// Next returns the next knock's time and stores it. A file it cannot read
// counts as no time stored, and a file it cannot write keeps the order in
// this process alone.
func (c *KnockClock) Next() int64 {
	c.mu.Lock()
	defer c.mu.Unlock()
	if stored := c.read(); stored > c.last {
		c.last = stored
	}
	next := c.now().UnixNano()
	if next <= c.last {
		next = c.last + 1
	}
	c.last = next
	c.write(next)
	return next
}

// read returns the time the file stores, 0 when there is none.
func (c *KnockClock) read() int64 {
	if c.path == "" {
		return 0
	}
	data, err := os.ReadFile(c.path)
	if err != nil {
		return 0
	}
	stored, err := strconv.ParseInt(strings.TrimSpace(string(data)), 10, 64)
	if err != nil {
		return 0
	}
	return stored
}

// write replaces the file with value through a file beside it, so a reader
// finds the old time or the new one whole.
func (c *KnockClock) write(value int64) {
	if c.path == "" {
		return
	}
	file, err := os.CreateTemp(filepath.Dir(c.path), filepath.Base(c.path)+".*")
	if err != nil {
		return
	}
	_, err = file.WriteString(strconv.FormatInt(value, 10) + "\n")
	if closeErr := file.Close(); err == nil {
		err = closeErr
	}
	if err == nil {
		err = os.Rename(file.Name(), c.path)
	}
	if err != nil {
		_ = os.Remove(file.Name())
	}
}
