package control

import (
	"encoding/json"
	"io"
	"sync"
	"sync/atomic"

	"github.com/libp2p/go-yamux/v4"
)

// usageKey names what a stream's bytes count toward: the path its session
// was on and the entry its open named.
type usageKey struct {
	Path    string
	Kind    string
	ID      string
	IsPanel bool
}

// usageCount is one key's bytes each way since the last take.
type usageCount struct {
	up   atomic.Uint64
	down atomic.Uint64
}

// usageCounter keeps one binding's stream bytes by key until the client
// takes them.
type usageCounter struct {
	// mu guards counts.
	mu     sync.Mutex
	counts map[usageKey]*usageCount
}

func newUsageCounter() *usageCounter {
	return &usageCounter{counts: make(map[usageKey]*usageCount)}
}

// usageKeyOf reads the key of a stream from its open record; an open that
// is not a JSON object of these fields counts under the path alone.
func usageKeyOf(path string, open json.RawMessage) usageKey {
	var fields struct {
		Kind    string `json:"kind"`
		ID      string `json:"id"`
		IsPanel bool   `json:"is_panel"`
	}
	if err := json.Unmarshal(open, &fields); err != nil {
		return usageKey{Path: path}
	}
	return usageKey{Path: path, Kind: fields.Kind, ID: fields.ID, IsPanel: fields.IsPanel}
}

// wrap is stream with its bytes counted under key.
func (u *usageCounter) wrap(stream *yamux.Stream, key usageKey) io.ReadWriteCloser {
	u.mu.Lock()
	count, ok := u.counts[key]
	if !ok {
		count = &usageCount{}
		u.counts[key] = count
	}
	u.mu.Unlock()
	return &countedStream{Stream: stream, count: count}
}

// take returns every key that carried bytes since the last take, with its
// bytes, and starts each count again.
func (u *usageCounter) take() []map[string]any {
	u.mu.Lock()
	defer u.mu.Unlock()
	taken := make([]map[string]any, 0, len(u.counts))
	for key, count := range u.counts {
		up, down := count.up.Swap(0), count.down.Swap(0)
		if up == 0 && down == 0 {
			continue
		}
		taken = append(taken, map[string]any{
			"path": key.Path, "kind": key.Kind, "id": key.ID, "is_panel": key.IsPanel,
			"up": up, "down": down,
		})
	}
	return taken
}

// countedStream is a yamux stream whose reads count down and writes up.
type countedStream struct {
	*yamux.Stream
	count *usageCount
}

func (s *countedStream) Read(p []byte) (int, error) {
	n, err := s.Stream.Read(p)
	s.count.down.Add(uint64(n)) // #nosec G115 -- a read's count is never negative
	return n, err
}

func (s *countedStream) Write(p []byte) (int, error) {
	n, err := s.Stream.Write(p)
	s.count.up.Add(uint64(n)) // #nosec G115 -- a write's count is never negative
	return n, err
}
