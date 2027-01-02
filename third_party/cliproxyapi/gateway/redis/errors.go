package redis

import "errors"

// ErrNotAvailable is what every call returns.
var ErrNotAvailable = errors.New("redis: not available in this build")

// Nil stands for a key that does not exist. No call returns it.
//
//lint:ignore ST1012 the gateway asks for it by this name
var Nil = errors.New("redis: nil")

// ErrClosed stands for a closed client. No call returns it.
var ErrClosed = errors.New("redis: client is closed")

// ErrPoolTimeout stands for a pool with no free connection. No call returns it.
var ErrPoolTimeout = errors.New("redis: connection pool timeout")

// Error is an error a server answered with. No call returns one.
type Error interface {
	error
	RedisError()
}
