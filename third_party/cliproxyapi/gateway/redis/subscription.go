package redis

import (
	"context"
	"time"
)

// Subscription is a server's answer to a subscription.
type Subscription struct {
	Kind    string
	Channel string
	Count   int
}

// Message is a message of a channel.
type Message struct {
	Channel string
	Payload string
}

// Pong is a server's answer to a PING.
type Pong struct {
	Payload string
}

// PubSub is a subscription that receives nothing.
type PubSub struct{}

// Close returns nil.
func (*PubSub) Close() error { return nil }

// Ping fails with ErrNotAvailable.
func (*PubSub) Ping(context.Context, ...string) error { return ErrNotAvailable }

// Receive fails with ErrNotAvailable.
func (*PubSub) Receive(context.Context) (any, error) { return nil, ErrNotAvailable }

// ReceiveTimeout fails with ErrNotAvailable.
func (*PubSub) ReceiveTimeout(context.Context, time.Duration) (any, error) {
	return nil, ErrNotAvailable
}
