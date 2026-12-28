package knock

import (
	"bytes"
	"encoding/json"
	"fmt"
)

// Payload is message 1's payload: what the peer says about itself before
// the hub knows whose key it holds.
type Payload struct {
	Protocol int    `json:"protocol"`
	Role     string `json:"role"`
	IsJoin   bool   `json:"is_join"`
	// Time is the peer's clock in Unix nanoseconds.
	Time int64 `json:"time"`
}

// Marshal writes the payload as the JSON message 1 carries. It returns the
// encoder's error, which a payload of these fields never meets.
func (p Payload) Marshal() ([]byte, error) {
	data, err := json.Marshal(p)
	if err != nil {
		return nil, fmt.Errorf("knock payload: %w", err)
	}
	return data, nil
}

// ParsePayload reads a payload's JSON object, ignores the padding after it
// and checks its role. It returns ErrKnockMalformed for bytes that do not
// open with the JSON object or a role that is neither agent nor client.
func ParsePayload(data []byte) (Payload, error) {
	var payload Payload
	if err := json.NewDecoder(bytes.NewReader(data)).Decode(&payload); err != nil {
		return Payload{}, fmt.Errorf("%w: payload: %w", ErrKnockMalformed, err)
	}
	if payload.Role != KnockRoleAgent && payload.Role != KnockRoleClient {
		return Payload{}, fmt.Errorf("%w: role %q", ErrKnockMalformed, payload.Role)
	}
	return payload, nil
}
