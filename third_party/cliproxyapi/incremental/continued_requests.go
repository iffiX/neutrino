package incremental

import (
	"slices"
	"sync"
)

// ContinuedRequests lists the ids of the requests sent as their new messages
// alone. It stores at most countMax ids and drops the oldest first.
type ContinuedRequests struct {
	countMax int

	mu  sync.Mutex // guards ids
	ids []string   // oldest first
}

// NewContinuedRequests returns an empty list.
func NewContinuedRequests(countMax int) *ContinuedRequests {
	return &ContinuedRequests{countMax: countMax}
}

// Add lists an id. An empty one is left out.
func (c *ContinuedRequests) Add(id string) {
	if id == "" {
		return
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	c.ids = append(c.ids, id)
	if extra := len(c.ids) - c.countMax; extra > 0 {
		c.ids = slices.Delete(c.ids, 0, extra)
	}
}

// Drop takes an id off the list.
func (c *ContinuedRequests) Drop(id string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.ids = slices.DeleteFunc(c.ids, func(listed string) bool { return listed == id })
}

// List returns a copy of the ids, oldest first.
func (c *ContinuedRequests) List() []string {
	c.mu.Lock()
	defer c.mu.Unlock()
	return append([]string{}, c.ids...)
}
