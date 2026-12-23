//go:build !darwin

package forward

import (
	"context"
	"net"
)

// dialHost dials one address once.
func dialHost(ctx context.Context, dialer *net.Dialer, address string) (net.Conn, error) {
	return dialer.DialContext(ctx, "tcp", address)
}
