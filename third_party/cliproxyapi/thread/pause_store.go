package thread

import (
	"sync"
	"time"
)

// PauseStore lists what goes without threads for a time. It stores at most
// countMax pauses.
type PauseStore struct {
	countMax int
	now      func() time.Time

	mu    sync.Mutex // guards until
	until map[Digest]time.Time
}

// NewPauseStore returns an empty store.
func NewPauseStore(countMax int) *PauseStore {
	return &PauseStore{countMax: countMax, now: time.Now, until: map[Digest]time.Time{}}
}

// Pause starts one pause. A longer one that runs already stays.
func (s *PauseStore) Pause(key Digest, age time.Duration) {
	s.mu.Lock()
	defer s.mu.Unlock()
	until := s.now().Add(age)
	if s.until[key].After(until) {
		return
	}
	if len(s.until) >= s.countMax {
		for other, end := range s.until {
			if len(s.until) >= s.countMax || !s.now().Before(end) {
				delete(s.until, other)
			}
		}
	}
	s.until[key] = until
}

// IsPaused reports whether a pause runs.
func (s *PauseStore) IsPaused(key Digest) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	until, isListed := s.until[key]
	return isListed && s.now().Before(until)
}
