package forward

import (
	"context"
	"net"
)

// dialHost dials one address, again after each ForwardLookupRetryPause
// while macOS answers "no route to host" within ForwardLookupGrace of the
// first attempt.
func dialHost(ctx context.Context, dialer *net.Dialer, address string) (net.Conn, error) {
	return dialRetried(ctx, func() (net.Conn, error) {
		return dialer.DialContext(ctx, "tcp", address)
	}, ForwardLookupGrace, ForwardLookupRetryPause)
}
