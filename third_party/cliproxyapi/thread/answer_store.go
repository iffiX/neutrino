package thread

import (
	"container/list"
	"sync"
	"time"
)

// KeptAnswer is what a later request needs to continue from an answer.
type KeptAnswer struct {
	// MessageID is the vendor's id of the answer.
	MessageID string
	// IsThinkingBound is the thread's fixed choice of thinking.block_binding.
	IsThinkingBound bool
	// IsResent marks an answer to a conversation sent whole again because its
	// continuation was refused.
	IsResent bool
}

type storedAnswer struct {
	key    Digest
	answer KeptAnswer
	until  time.Time
}

// AnswerStore keeps answers by the digest of the conversation they end. It
// stores at most countMax answers and drops the oldest first.
type AnswerStore struct {
	ageMax   time.Duration
	countMax int
	now      func() time.Time

	mu      sync.Mutex // guards entries and order
	entries map[Digest]*list.Element
	order   *list.List // oldest first
}

// NewAnswerStore returns an empty store.
func NewAnswerStore(ageMax time.Duration, countMax int) *AnswerStore {
	return &AnswerStore{ageMax: ageMax, countMax: countMax, now: time.Now, entries: map[Digest]*list.Element{}, order: list.New()}
}

// Keep stores an answer.
func (s *AnswerStore) Keep(key Digest, answer KeptAnswer) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if old, isKept := s.entries[key]; isKept {
		s.drop(old)
	}
	s.entries[key] = s.order.PushBack(&storedAnswer{key: key, answer: answer, until: s.now().Add(s.ageMax)})
	for oldest := s.order.Front(); oldest != nil; oldest = s.order.Front() {
		if s.order.Len() <= s.countMax && s.now().Before(oldest.Value.(*storedAnswer).until) {
			break
		}
		s.drop(oldest)
	}
}

// Take returns an answer and forgets it. The vendor continues each answer
// once, so a second request never gets the same one.
func (s *AnswerStore) Take(key Digest) (KeptAnswer, bool) {
	s.mu.Lock()
	defer s.mu.Unlock()
	element, isKept := s.entries[key]
	if !isKept {
		return KeptAnswer{}, false
	}
	s.drop(element)
	stored := element.Value.(*storedAnswer)
	return stored.answer, s.now().Before(stored.until)
}

// Len returns how many answers are kept.
func (s *AnswerStore) Len() int {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.order.Len()
}

// drop removes one element. The caller locks mu.
func (s *AnswerStore) drop(element *list.Element) {
	s.order.Remove(element)
	delete(s.entries, element.Value.(*storedAnswer).key)
}
