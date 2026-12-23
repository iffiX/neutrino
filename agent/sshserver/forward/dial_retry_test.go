package forward

import (
	"context"
	"errors"
	"fmt"
	"net"
	"syscall"
	"testing"
	"time"
)

func TestOnlyAQuickNoRouteToHostIsDialedAgain(t *testing.T) {
	unreachable := fmt.Errorf("dial tcp: %w", syscall.EHOSTUNREACH)
	refused := fmt.Errorf("dial tcp: %w", syscall.ECONNREFUSED)
	cases := []struct {
		name      string
		failures  []error
		delay     time.Duration
		wantCalls int
		wantErr   error
	}{
		{"no route twice, then a connection", []error{unreachable, unreachable}, 0, 3, nil},
		{"a refusal is final", []error{refused, unreachable}, 0, 1, syscall.ECONNREFUSED},
		{"no route after the grace is final", []error{unreachable, unreachable}, 60 * time.Millisecond, 1, syscall.EHOSTUNREACH},
	}
	for _, test := range cases {
		t.Run(test.name, func(t *testing.T) {
			calls := 0
			dial := func() (net.Conn, error) {
				calls++
				time.Sleep(test.delay)
				if calls <= len(test.failures) {
					return nil, test.failures[calls-1]
				}
				client, server := net.Pipe()
				server.Close()
				return client, nil
			}
			conn, err := dialRetried(context.Background(), dial, 50*time.Millisecond, time.Millisecond)
			if conn != nil {
				conn.Close()
			}
			if calls != test.wantCalls {
				t.Fatalf("dialed %d times, want %d", calls, test.wantCalls)
			}
			if test.wantErr == nil && err != nil || test.wantErr != nil && !errors.Is(err, test.wantErr) {
				t.Fatalf("got %v, want %v", err, test.wantErr)
			}
		})
	}
}

func TestAnEndedContextStopsTheRetries(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	calls := 0
	dial := func() (net.Conn, error) {
		calls++
		return nil, syscall.EHOSTUNREACH
	}
	if _, err := dialRetried(ctx, dial, time.Minute, time.Millisecond); !errors.Is(err, syscall.EHOSTUNREACH) || calls != 1 {
		t.Fatalf("got %v after %d dials", err, calls)
	}
}
