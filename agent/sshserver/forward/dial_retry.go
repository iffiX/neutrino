package forward

import (
	"context"
	"errors"
	"net"
	"syscall"
	"time"
)

// dialRetried returns dial's result, calling dial again after each pause
// while it fails with "no route to host" and grace has not passed since the
// first call began, or until ctx ends.
func dialRetried(ctx context.Context, dial func() (net.Conn, error), grace, pause time.Duration) (net.Conn, error) {
	started := time.Now()
	for {
		conn, err := dial()
		if err == nil || !errors.Is(err, syscall.EHOSTUNREACH) || time.Since(started) >= grace {
			return conn, err
		}
		timer := time.NewTimer(pause)
		select {
		case <-ctx.Done():
			timer.Stop()
			return nil, err
		case <-timer.C:
		}
	}
}
