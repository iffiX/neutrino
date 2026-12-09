package knock

import (
	"container/list"
	"math"
	"sort"
	"sync"
)

// ReplayWindow stores the knock times it accepted from each static key. It
// stores at most max keys and drops the least recently used key first.
type ReplayWindow struct {
	max int
	// mu guards entries and order.
	mu      sync.Mutex
	entries map[[32]byte]*list.Element
	order   *list.List
}

// replayEntry is one key's accepted times, ascending, and the time at and
// below which every knock of the key is refused.
type replayEntry struct {
	key   [32]byte
	floor int64
	times []int64
}

// NewReplayWindow makes a window remembering at most max keys.
func NewReplayWindow(max int) *ReplayWindow {
	return &ReplayWindow{max: max, entries: make(map[[32]byte]*list.Element), order: list.New()}
}

// Accept reports whether a knock from publicKey at time is new, and records
// it when it is. A time is new when the key never had it accepted and it is
// less than KnockReplaySpan before the key's latest accepted time. The first
// knock of a key is accepted.
func (w *ReplayWindow) Accept(publicKey []byte, time int64) bool {
	var key [32]byte
	copy(key[:], publicKey)
	w.mu.Lock()
	defer w.mu.Unlock()
	if element, ok := w.entries[key]; ok {
		if !element.Value.(*replayEntry).take(time) {
			return false
		}
		w.order.MoveToFront(element)
		return true
	}
	if w.order.Len() >= w.max {
		oldest := w.order.Back()
		delete(w.entries, oldest.Value.(*replayEntry).key)
		w.order.Remove(oldest)
	}
	entry := &replayEntry{key: key, floor: math.MinInt64}
	entry.take(time)
	w.entries[key] = w.order.PushFront(entry)
	return true
}

// Len is the number of keys the window holds.
func (w *ReplayWindow) Len() int {
	w.mu.Lock()
	defer w.mu.Unlock()
	return w.order.Len()
}

// take records time when it is new to the entry and reports whether it was.
// Past KnockReplayTimesMax times the earliest is dropped and becomes the
// floor.
func (e *replayEntry) take(time int64) bool {
	if time <= e.floor || time <= e.spanFloor() {
		return false
	}
	at := sort.Search(len(e.times), func(i int) bool { return e.times[i] >= time })
	if at < len(e.times) && e.times[at] == time {
		return false
	}
	e.times = append(e.times, 0)
	copy(e.times[at+1:], e.times[at:])
	e.times[at] = time
	spanFloor := e.spanFloor()
	dropped := 0
	for dropped < len(e.times) && e.times[dropped] <= spanFloor {
		dropped++
	}
	if len(e.times)-dropped > KnockReplayTimesMax {
		dropped = len(e.times) - KnockReplayTimesMax
		e.floor = e.times[dropped-1]
	}
	e.times = append(e.times[:0], e.times[dropped:]...)
	return true
}

// spanFloor is the time KnockReplaySpan before the entry's latest; a time at
// or below it is refused.
func (e *replayEntry) spanFloor() int64 {
	if len(e.times) == 0 {
		return math.MinInt64
	}
	latest := e.times[len(e.times)-1]
	if latest < math.MinInt64+int64(KnockReplaySpan) {
		return math.MinInt64
	}
	return latest - int64(KnockReplaySpan)
}
