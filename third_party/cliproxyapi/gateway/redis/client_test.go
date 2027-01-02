package redis

import (
	"context"
	"errors"
	"testing"
	"time"
)

// TestEveryCommandIsNotAvailable holds that a client never connects: each
// command, a subscription and a connection of its own fail at once.
func TestEveryCommandIsNotAvailable(t *testing.T) {
	ctx := context.Background()
	client := NewClient(&Options{Addr: "127.0.0.1:1"})
	outcomes := map[string]error{
		"Process": client.Process(ctx, NewStringCmd(ctx, "HELLO")),
		"Do":      client.Do(ctx, "HELLO").Err(),
		"Ping":    client.Ping(ctx).Err(),
		"Get":     client.Get(ctx, "key").Err(),
		"Expire":  client.Expire(ctx, "key", time.Second).Err(),
		"Conn":    client.Conn().Ping(ctx).Err(),
	}
	_, outcomes["Receive"] = client.Subscribe(ctx, "channel").Receive(ctx)
	_, outcomes["Dial"] = NewDialer(client.Options())(ctx, "tcp", "127.0.0.1:1")
	for name, err := range outcomes {
		if !errors.Is(err, ErrNotAvailable) {
			t.Errorf("%s: %v", name, err)
		}
	}
	if err := client.Close(); err != nil {
		t.Errorf("Close: %v", err)
	}
}
