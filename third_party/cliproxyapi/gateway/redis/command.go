package redis

import "context"

// Cmder is a command and its outcome.
type Cmder interface {
	Err() error
}

// Cmd is a command whose answer would be a T. Every outcome is
// ErrNotAvailable.
type Cmd[T any] struct{}

// NewStringCmd returns a command with a text answer.
func NewStringCmd(context.Context, ...any) *Cmd[string] {
	return &Cmd[string]{}
}

// Err returns ErrNotAvailable.
func (*Cmd[T]) Err() error { return ErrNotAvailable }

// Result returns no answer and ErrNotAvailable.
func (*Cmd[T]) Result() (answer T, err error) { return answer, ErrNotAvailable }

// Bytes returns no answer and ErrNotAvailable.
func (*Cmd[T]) Bytes() ([]byte, error) { return nil, ErrNotAvailable }

// Text returns no answer and ErrNotAvailable.
func (*Cmd[T]) Text() (string, error) { return "", ErrNotAvailable }

// Int64 returns no answer and ErrNotAvailable.
func (*Cmd[T]) Int64() (int64, error) { return 0, ErrNotAvailable }

// SetVal does nothing.
func (*Cmd[T]) SetVal(T) {}
