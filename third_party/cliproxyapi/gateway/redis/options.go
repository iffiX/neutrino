package redis

import (
	"context"
	"crypto/tls"
	"net"
	"time"

	"github.com/redis/go-redis/v9/maintnotifications"
)

// Options are the settings of a client the gateway fills in. None has an
// effect.
type Options struct {
	Addr                     string
	Dialer                   func(ctx context.Context, network, address string) (net.Conn, error)
	OnConnect                func(ctx context.Context, conn *Conn) error
	DialTimeout              time.Duration
	ReadTimeout              time.Duration
	WriteTimeout             time.Duration
	MaxRetries               int
	DialerRetries            int
	PoolSize                 int
	MinIdleConns             int
	ContextTimeoutEnabled    bool
	TLSConfig                *tls.Config
	MaintNotificationsConfig *maintnotifications.Config
}

// NewDialer returns a dialer that fails with ErrNotAvailable.
func NewDialer(*Options) func(context.Context, string, string) (net.Conn, error) {
	return func(context.Context, string, string) (net.Conn, error) {
		return nil, ErrNotAvailable
	}
}
