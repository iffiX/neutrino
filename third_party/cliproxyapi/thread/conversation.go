package thread

import "bytes"

// Conversation is a request reduced to digests.
type Conversation struct {
	// Scope covers the caller and every field that stays the same.
	Scope Digest
	// Answered covers the scope and the messages up to the last answer.
	Answered Digest

	whole           Digest
	newFrom         int
	hasNew          bool
	isThinkingBound bool
}

// HasNewTurn reports whether a user's message follows an answer.
func (c *Conversation) HasNewTurn() bool { return c.newFrom > 0 && c.hasNew }

// WithAnswer returns the digest of the conversation once the answer is part
// of it. The next request's Answered equals it when nothing else changed.
func (c *Conversation) WithAnswer(answer Digest) Digest { return joinDigests(c.whole, answer) }

// IsThinkingBound reports whether the whole request carries a binding.
func (c *Conversation) IsThinkingBound() bool { return c.isThinkingBound }

// answerDigest returns the digest of an answer as a message of the history.
func answerDigest(blocks []byte) (Digest, error) {
	message := bytes.Join([][]byte{[]byte(`{"role":"assistant","content":`), blocks, []byte(`}`)}, nil)
	digest, _, err := messageDigest(message)
	return digest, err
}
